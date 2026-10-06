import { forwardRef, useId, type ReactNode } from "react";
import { IconCheck, IconMinus } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";

export interface CheckboxProps extends BaseProps {
  checked: boolean | "mixed";
  onChange: (checked: boolean) => void;
  /** Etykieta: tekst albo fragment z odsyłaczem; klikalna i przypięta do pola. */
  label?: ReactNode;
  ariaLabel?: string;
  description?: string;
  disabled?: boolean;
  error?: string | undefined;
  /** Pole niepoprawne bez własnego komunikatu; komunikat stoi obok, wskazany przez `describedBy`. */
  invalid?: boolean;
  /** Identyfikatory elementów opisujących pole (np. wspólny komunikat błędu formularza). */
  describedBy?: string;
}

/** Pole wyboru ze stanem mieszanym (WAI-ARIA `role="checkbox"` na przycisku). */
export const Checkbox = forwardRef<HTMLButtonElement, CheckboxProps>(function Checkbox(
  {
    checked,
    onChange,
    label,
    ariaLabel,
    description,
    disabled = false,
    error,
    invalid = false,
    describedBy,
    className,
    ...rest
  },
  ref,
) {
  const id = useId();
  const described = [description ? `${id}-description` : null, describedBy ?? null]
    .filter(Boolean)
    .join(" ");
  const mixed = checked === "mixed";
  return (
    <div className={cx("nx-checkbox", className)} {...rest}>
      <div className="nx-checkbox__row">
        <button
          ref={ref}
          type="button"
          id={id}
          role="checkbox"
          className="nx-checkbox__box nx-focusable nx-transition nx-touch-target"
          aria-checked={mixed ? "mixed" : checked}
          aria-label={label ? undefined : ariaLabel}
          aria-labelledby={label ? `${id}-label` : undefined}
          aria-describedby={described || undefined}
          aria-invalid={error || invalid ? true : undefined}
          disabled={disabled || undefined}
          onClick={() => {
            onChange(checked !== true);
          }}
        >
          {mixed ? <IconMinus size={12} /> : checked ? <IconCheck size={12} /> : null}
        </button>
        {label ? (
          <label id={`${id}-label`} htmlFor={id} className="nx-checkbox__label">
            {label}
          </label>
        ) : null}
      </div>
      {description ? (
        <p id={`${id}-description`} className="nx-checkbox__description">
          {description}
        </p>
      ) : null}
      {error ? <p className="nx-checkbox__error">{error}</p> : null}
    </div>
  );
});

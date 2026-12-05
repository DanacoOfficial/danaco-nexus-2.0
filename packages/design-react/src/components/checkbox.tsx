// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/checkbox.tsx
// Responsibility:   Implements checkbox.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { forwardRef, useId, type ReactNode } from "react";
import { IconCheck, IconMinus } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";

export interface CheckboxProps extends BaseProps {
  checked: boolean | "mixed";
  onChange: (checked: boolean) => void;
  /** Pole zawiera etykietę: tekst albo fragment z odsyłaczem; etykieta jest klikalna i przypięta do pola. */
  label?: ReactNode;
  ariaLabel?: string;
  description?: string;
  disabled?: boolean;
  error?: string | undefined;
  /** Pole niepoprawne bez własnego komunikatu; komunikat stoi obok, wskazany przez `describedBy`. */
  invalid?: boolean;
  /** Pole zawiera identyfikatory elementów opisujących pole (na przykład wspólny komunikat błędu formularza). */
  describedBy?: string;
}

function describedByIds(
  id: string,
  description: string | undefined,
  describedBy: string | undefined,
): string | undefined {
  const ids = [description ? `${id}-description` : null, describedBy ?? null];
  return ids.filter(Boolean).join(" ") || undefined;
}

function glyphOf(checked: boolean | "mixed"): ReactNode {
  if (checked === "mixed") return <IconMinus size={12} />;
  return checked ? <IconCheck size={12} /> : null;
}

interface AriaSource {
  id: string;
  label: ReactNode;
  ariaLabel: string | undefined;
  error: string | undefined;
  invalid: boolean;
}

function ariaOf({ id, label, ariaLabel, error, invalid }: AriaSource) {
  return {
    "aria-label": label ? undefined : ariaLabel,
    "aria-labelledby": label ? `${id}-label` : undefined,
    "aria-invalid": error || invalid ? true : undefined,
  };
}

/** Komponent jest polem wyboru ze stanem mieszanym (WAI-ARIA `role="checkbox"` na przycisku). */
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
  return (
    <div className={cx("nx-checkbox", className)} {...rest}>
      <div className="nx-checkbox__row">
        <button
          ref={ref}
          type="button"
          id={id}
          role="checkbox"
          className="nx-checkbox__box nx-focusable nx-transition nx-touch-target"
          aria-checked={checked}
          {...ariaOf({ id, label, ariaLabel, error, invalid })}
          aria-describedby={describedByIds(id, description, describedBy)}
          disabled={disabled || undefined}
          onClick={() => {
            onChange(checked !== true);
          }}
        >
          {glyphOf(checked)}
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

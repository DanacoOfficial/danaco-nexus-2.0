// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/switch.tsx
// Responsibility:   Implements switch.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId, useState } from "react";
import { cx, type BaseProps } from "../types.ts";
import { Spinner } from "./progress.tsx";

export interface SwitchProps extends BaseProps {
  checked: boolean;
  /** Gdy zwraca obietnicę, przełącznik pokazuje zapisywanie i blokuje kolejne kliknięcia. */
  onChange: (checked: boolean) => void | Promise<void>;
  label: string;
  description?: string;
  disabled?: boolean;
}

/** Komponent jest przełącznikiem ustawienia działającego natychmiast. */
export function Switch({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  className,
  ...rest
}: SwitchProps) {
  const id = useId();
  const [saving, setSaving] = useState(false);

  const toggle = () => {
    if (disabled || saving) return;
    const result = onChange(!checked);
    if (result instanceof Promise) {
      setSaving(true);
      void result.finally(() => {
        setSaving(false);
      });
    }
  };

  return (
    <div className={cx("nx-switch", className)} {...rest}>
      <span className="nx-switch__text">
        <label id={`${id}-label`} htmlFor={id} className="nx-switch__label">
          {label}
        </label>
        {description ? (
          <span id={`${id}-description`} className="nx-switch__description">
            {description}
          </span>
        ) : null}
      </span>
      <button
        type="button"
        id={id}
        role="switch"
        className="nx-switch__track nx-focusable nx-transition nx-touch-target"
        aria-checked={checked}
        aria-labelledby={`${id}-label`}
        aria-describedby={description ? `${id}-description` : undefined}
        aria-busy={saving || undefined}
        disabled={disabled || undefined}
        onClick={toggle}
      >
        <span className="nx-switch__thumb">{saving ? <Spinner /> : null}</span>
      </button>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

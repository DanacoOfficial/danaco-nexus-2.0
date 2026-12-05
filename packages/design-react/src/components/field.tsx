// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/field.tsx
// Responsibility:   Implements field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import { IconStatusError } from "@nexus/design-icons/react";
import { describedBy } from "@nexus/design-styles";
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
  /** Pole zawiera dodatek po prawej w wierszu etykiety, na przykład licznik znaków. */
  labelAside?: ReactNode;
  /** `auto` zdejmuje domyślne rozciągnięcie na całą szerokość rodzica. */
  width?: "full" | "auto" | undefined;
  children: ReactNode;
}

export { describedBy };

/** Komponent renderuje oprawę pola formularza: etykietę, znacznik „opcjonalne”, opis i komunikat błędu. */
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

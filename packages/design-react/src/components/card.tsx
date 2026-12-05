// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/card.tsx
// Responsibility:   Implements card.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import { cx, type BaseProps } from "../types.ts";

export interface CardProps extends BaseProps {
  /** Cała karta jest jednym celem kliknięcia. */
  onClick?: () => void;
  href?: string;
  selected?: boolean;
  /** Pole włącza uniesienie przy wskazaniu; domyślnie jest włączone dla kart klikalnych. */
  interactive?: boolean;
  header?: ReactNode;
  footer?: ReactNode;
  children?: ReactNode;
}

/** Komponent jest wspólną powierzchnią treści. Karta z `href` jest odsyłaczem, z `onClick` przyciskiem. */
export function Card({
  onClick,
  href,
  selected = false,
  interactive,
  header,
  footer,
  className,
  children,
  ...rest
}: CardProps) {
  const clickable = interactive ?? Boolean(onClick ?? href);
  const common = {
    className: cx("nx-card", clickable && "nx-focusable", className),
    "data-selected": selected ? "true" : undefined,
    "data-interactive": clickable ? "" : undefined,
  };
  const inner = (
    <div className="nx-card__inner">
      {header}
      {children}
      {footer}
    </div>
  );
  if (href) {
    return (
      <a href={href} aria-current={selected ? "true" : undefined} {...common} {...rest}>
        {inner}
      </a>
    );
  }
  if (onClick) {
    return (
      <button type="button" onClick={onClick} aria-pressed={selected} {...common} {...rest}>
        {inner}
      </button>
    );
  }
  return (
    <div {...common} {...rest}>
      {inner}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

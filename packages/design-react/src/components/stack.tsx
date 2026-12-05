// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/stack.tsx
// Responsibility:   Implements stack.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { CSSProperties, ElementType, ReactNode } from "react";
import { cx, type BaseProps } from "../types.ts";

export interface StackProps extends BaseProps {
  as?: ElementType;
  /** Pole zawiera odstęp jako nazwę tokenu `--nx-space-*` bez przedrostka, na przykład `4`; domyślnie przyjmuje rolę
  /** `stack`. */
  gap?: string;
  align?: "start" | "center" | "end";
  children?: ReactNode;
}

/** Komponent jest układem pionowym z jednolitym odstępem. */
export function Stack({
  as: Element = "div",
  gap,
  align,
  className,
  children,
  ...rest
}: StackProps) {
  const style = gap ? ({ "--nx-stack-gap": `var(--nx-space-${gap})` } as CSSProperties) : undefined;
  return (
    <Element className={cx("nx-stack", className)} data-align={align} style={style} {...rest}>
      {children}
    </Element>
  );
}

export interface ClusterProps extends BaseProps {
  as?: ElementType;
  gap?: string;
  justify?: "start" | "center" | "end" | "between";
  children?: ReactNode;
}

/** Komponent jest rzędem elementów zawijanym do kolejnych wierszy. */
export function Cluster({
  as: Element = "div",
  gap,
  justify,
  className,
  children,
  ...rest
}: ClusterProps) {
  const style = gap
    ? ({ "--nx-cluster-gap": `var(--nx-space-${gap})` } as CSSProperties)
    : undefined;
  return (
    <Element className={cx("nx-cluster", className)} data-justify={justify} style={style} {...rest}>
      {children}
    </Element>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

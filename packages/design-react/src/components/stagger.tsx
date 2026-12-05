// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/stagger.tsx
// Responsibility:   Implements stagger.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  Children,
  cloneElement,
  isValidElement,
  type CSSProperties,
  type ElementType,
  type ReactNode,
} from "react";
import { cx, type BaseProps } from "../types.ts";

const MAX_STAGGER_STEPS = 4;

export interface StaggerProps extends BaseProps {
  as?: ElementType;
  children: ReactNode;
}

/** Funkcja zwraca opóźnienie wejścia elementu o danym numerze: najwyżej `MAX_STAGGER_STEPS` kroków
/** `--nx-stagger-step`. */
export function staggerDelay(index: number): CSSProperties {
  const step = Math.min(index, MAX_STAGGER_STEPS);
  return {
    "--nx-stagger-delay": `calc(var(--nx-stagger-step) * ${String(step)})`,
  } as CSSProperties;
}

/** Kaskada wejścia: kolejne dzieci dostają rosnące opóźnienie, od piątego wchodzą razem z czwartym. */
export function Stagger({ as: Element = "div", className, children, ...rest }: StaggerProps) {
  const items = Children.toArray(children).map((child, index) => {
    if (!isValidElement<{ className?: string; style?: CSSProperties }>(child)) return child;
    return cloneElement(child, {
      className: cx(child.props.className, "nx-stagger-item"),
      style: { ...staggerDelay(index), ...child.props.style },
    });
  });
  return (
    <Element className={className} {...rest}>
      {items}
    </Element>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

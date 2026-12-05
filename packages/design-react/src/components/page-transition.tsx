// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/page-transition.tsx
// Responsibility:   Implements page-transition.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useReducedMotion } from "../hooks/use-reduced-motion.ts";
import { cx, type BaseProps } from "../types.ts";

export interface PageTransitionProps extends BaseProps {
  /** Zmiana tej wartości uruchamia przejście między widokami. */
  viewKey: string;
  children: ReactNode;
}

/**
 * Przejście między widokami: z View Transitions API, gdy przeglądarka je ma i ruch nie jest
 * ograniczony; w innym razie nowa treść wchodzi od razu.
 */
export function PageTransition({ viewKey, className, children, ...rest }: PageTransitionProps) {
  const reduced = useReducedMotion();
  const [view, setView] = useState({ key: viewKey, content: children });
  const previousKey = useRef(viewKey);

  useEffect(() => {
    const next = { key: viewKey, content: children };
    const changed = previousKey.current !== viewKey;
    previousKey.current = viewKey;
    if (changed && !reduced && typeof document.startViewTransition === "function") {
      document.startViewTransition(() => {
        setView(next);
      });
      return;
    }
    setView(next);
  }, [children, reduced, viewKey]);

  return (
    <div key={view.key} className={cx("nx-page-transition", className)} {...rest}>
      {view.content}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

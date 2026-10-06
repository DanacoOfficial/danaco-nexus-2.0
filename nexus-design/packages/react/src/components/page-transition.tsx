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

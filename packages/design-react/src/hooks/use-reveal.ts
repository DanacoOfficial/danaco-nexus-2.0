// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/hooks/use-reveal.ts
// Responsibility:   Implements use-reveal.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState, type CSSProperties } from "react";
import { useReducedMotion } from "./use-reduced-motion.ts";

export interface RevealOptions {
  /** Pole zawiera numer w kaskadzie; opóźnienie wynosi min(index, 4) × --nx-stagger-step. */
  index?: number;
  /** Pole zawiera część elementu widoczną przed pokazaniem, 0–1. */
  threshold?: number;
  /** Pokazanie tylko raz; bez tego treść chowa się po wyjściu z kadru. */
  once?: boolean;
}

export interface RevealResult {
  ref: (element: HTMLElement | null) => void;
  visible: boolean;
  props: { className: string; "data-visible": "true" | "false"; style: CSSProperties };
}

const MAX_STAGGER_STEPS = 4;

/**
 * Hook uruchamia wejście przy przewijaniu z kaskadą. Bez IntersectionObserver i przy ograniczonym ruchu
 * treść jest widoczna od razu.
 */
export function useReveal({
  index = 0,
  threshold = 0.15,
  once = true,
}: RevealOptions = {}): RevealResult {
  const reduced = useReducedMotion();
  const [element, setElement] = useState<HTMLElement | null>(null);
  const [intersecting, setIntersecting] = useState(false);
  const observable = typeof IntersectionObserver !== "undefined";
  const done = useRef(false);

  useEffect(() => {
    if (!element || reduced || !observable) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            done.current = true;
            setIntersecting(true);
          } else if (!once) {
            setIntersecting(false);
          }
        }
        if (once && done.current) observer.disconnect();
      },
      { threshold },
    );
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [element, observable, once, reduced, threshold]);

  const visible = reduced || !observable || intersecting;
  const step = Math.min(index, MAX_STAGGER_STEPS);
  const style =
    step > 0
      ? ({
          "--nx-stagger-delay": `calc(var(--nx-stagger-step) * ${String(step)})`,
        } as CSSProperties)
      : {};
  return {
    ref: setElement,
    visible,
    props: { className: "nx-reveal", "data-visible": visible ? "true" : "false", style },
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

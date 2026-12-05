// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/tooltip.tsx
// Responsibility:   Implements tooltip.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  cloneElement,
  isValidElement,
  useEffect,
  useId,
  useRef,
  useState,
  type ReactElement,
  type ReactNode,
} from "react";
import { cx, tokenMs, type BaseProps, type Shortcut } from "../types.ts";
import { Kbd } from "./kbd.tsx";

export interface TooltipProps extends BaseProps {
  content: string;
  shortcut?: Shortcut | undefined;
  side?: "top" | "right" | "bottom" | "left";
  /** Pole zawiera zwłokę w milisekundach; domyślnie używa tokenu `--nx-delay-tooltip`. */
  delayMs?: number;
  children: ReactNode;
}

/** Kolejny dymek w ciągu `--nx-delay-tooltip-skip` od zamknięcia poprzedniego pojawia się bez zwłoki. */
let lastClosedAt = 0;

interface TooltipTimer {
  open: boolean;
  show: (immediate: boolean) => void;
  hide: () => void;
}

/** Hook zarządza zwłoką pokazania i wspólnym oknem „bez zwłoki” dla kolejnych dymków. */
function useTooltipTimer(delayMs: number | undefined): TooltipTimer {
  const [open, setOpen] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );

  const show = (immediate: boolean) => {
    const skipWindow = tokenMs("--nx-delay-tooltip-skip") ?? 0;
    const recent = Date.now() - lastClosedAt < skipWindow;
    const delay = immediate || recent ? 0 : (delayMs ?? tokenMs("--nx-delay-tooltip") ?? 0);
    if (timer.current) clearTimeout(timer.current);
    if (delay <= 0) {
      setOpen(true);
      return;
    }
    timer.current = setTimeout(() => {
      setOpen(true);
    }, delay);
  };

  const hide = () => {
    if (timer.current) clearTimeout(timer.current);
    if (open) lastClosedAt = Date.now();
    setOpen(false);
  };

  return { open, show, hide };
}

export function Tooltip({
  content,
  shortcut,
  side = "top",
  delayMs,
  children,
  className,
  ...rest
}: TooltipProps) {
  const id = useId();
  const { open, show, hide } = useTooltipTimer(delayMs);
  const child = isValidElement(children)
    ? cloneElement(children as ReactElement<{ "aria-describedby"?: string | undefined }>, {
        "aria-describedby": open ? id : undefined,
      })
    : children;

  return (
    <span
      className={cx("nx-tooltip-anchor", className)}
      onPointerEnter={() => {
        show(false);
      }}
      onPointerLeave={hide}
      onFocusCapture={() => {
        show(true);
      }}
      onBlurCapture={hide}
      onKeyDown={(event) => {
        if (event.key === "Escape") hide();
      }}
      {...rest}
    >
      {child}
      {open ? (
        <span id={id} role="tooltip" className="nx-tooltip" data-side={side}>
          <span className="nx-tooltip__content">
            {content}
            {shortcut ? <Kbd keys={shortcut} variant="inverse" /> : null}
          </span>
        </span>
      ) : null}
    </span>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

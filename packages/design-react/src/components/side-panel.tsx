// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/side-panel.tsx
// Responsibility:   Implements side-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  useRef,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from "react";
import { IconClose } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";
import { IconButton } from "./button.tsx";

export interface SidePanelProps extends BaseProps {
  heading: string;
  open: boolean;
  /** Pole zawiera szerokość w pikselach. */
  width: number;
  minWidth?: number;
  maxWidth?: number;
  onResize: (width: number) => void;
  onClose: () => void;
  actions?: ReactNode;
  children?: ReactNode;
}

const RESIZE_STEP = 16;

interface ResizeHandlers {
  onKeyDown: (event: KeyboardEvent<HTMLButtonElement>) => void;
  onPointerDown: (event: PointerEvent<HTMLButtonElement>) => void;
}

/** Zmiana szerokości przeciąganiem i klawiszami; panel stoi przy prawej krawędzi, więc strzałka w lewo poszerza. */
function useResize(
  width: number,
  min: number,
  max: number,
  onResize: (width: number) => void,
): ResizeHandlers {
  const current = useRef(width);
  current.current = width;

  const setWidth = (next: number) => {
    const clamped = Math.round(Math.min(Math.max(next, min), max));
    if (clamped === current.current) return;
    current.current = clamped;
    onResize(clamped);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const targets: Record<string, number> = {
      ArrowLeft: current.current + RESIZE_STEP,
      ArrowRight: current.current - RESIZE_STEP,
      Home: min,
      End: max,
    };
    const target = targets[event.key];
    if (target === undefined) return;
    event.preventDefault();
    setWidth(target);
  };

  const onPointerDown = (event: PointerEvent<HTMLButtonElement>) => {
    const handle = event.currentTarget;
    handle.setPointerCapture(event.pointerId);
    const startX = event.clientX;
    const startWidth = current.current;
    const onMove = (move: globalThis.PointerEvent) => {
      setWidth(startWidth + (startX - move.clientX));
    };
    const onUp = () => {
      handle.removeEventListener("pointermove", onMove);
      handle.removeEventListener("pointerup", onUp);
    };
    handle.addEventListener("pointermove", onMove);
    handle.addEventListener("pointerup", onUp);
  };

  return { onKeyDown, onPointerDown };
}

/** Komponent jest panelem bocznym z regulacją szerokości: przeciąganie albo strzałki na uchwycie
/** (`role="separator"`). */
export function SidePanel({
  heading,
  open,
  width,
  minWidth = 280,
  maxWidth = 640,
  onResize,
  onClose,
  actions,
  className,
  children,
  ...rest
}: SidePanelProps) {
  const resize = useResize(width, minWidth, maxWidth, onResize);
  return (
    <aside
      className={cx("nx-side-panel", className)}
      data-open={open ? "true" : "false"}
      inert={!open}
      aria-label={heading}
      style={{ "--nx-side-panel-width": `${String(width)}px` } as CSSProperties}
      {...rest}
    >
      <button
        type="button"
        role="separator"
        className="nx-side-panel__resizer"
        aria-orientation="vertical"
        aria-label="Zmień szerokość panelu"
        aria-valuemin={minWidth}
        aria-valuemax={maxWidth}
        aria-valuenow={width}
        {...resize}
      />
      <header className="nx-side-panel__header">
        <h2 className="nx-side-panel__title">{heading}</h2>
        {actions}
        <IconButton
          icon={<IconClose size={16} />}
          label="Zamknij panel"
          size="sm"
          onClick={onClose}
        />
      </header>
      <div className="nx-side-panel__content">{children}</div>
    </aside>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

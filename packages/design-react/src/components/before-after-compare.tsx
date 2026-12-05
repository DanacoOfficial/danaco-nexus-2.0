// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/before-after-compare.tsx
// Responsibility:   Implements before-after-compare.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
  type RefObject,
} from "react";
import { IconCompare } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";
import { Badge } from "./badge.tsx";

export interface BeforeAfterCompareProps extends BaseProps {
  beforeUrl: string;
  afterUrl: string;
  beforeAlt: string;
  afterAlt: string;
  /** 0–1; bez wartości komponent prowadzi własny stan. */
  position?: number;
  onPositionChange?: (position: number) => void;
  /** Tylko wynik: uchwyt i obraz „przed” są ukryte. */
  resultOnly?: boolean;
  /** Pole zawiera wysokość obszaru jako wartość CSS; domyślnie jest to połowa panelu szerokiego. */
  height?: string;
}

const KEY_STEP = 0.05;

const clamp = (value: number): number => Math.min(1, Math.max(0, value));

interface Split {
  value: number;
  update: (value: number) => void;
}

/** Hook zwraca położenie podziału: własny stan albo wartość kontrolowaną z zewnątrz. */
function useSplit(
  position: number | undefined,
  onChange: ((position: number) => void) | undefined,
): Split {
  const [own, setOwn] = useState(0.5);
  return {
    value: position ?? own,
    update: (value) => {
      const next = clamp(value);
      setOwn(next);
      onChange?.(next);
    },
  };
}

interface HandleProps {
  split: Split;
  area: RefObject<HTMLDivElement | null>;
}

function CompareHandle({ split, area }: HandleProps) {
  const percent = Math.round(split.value * 100);

  const fromPointer = (event: PointerEvent<HTMLElement>) => {
    const box = area.current?.getBoundingClientRect();
    if (box && box.width > 0) split.update((event.clientX - box.left) / box.width);
  };

  const onKeyDown = (event: KeyboardEvent) => {
    const targets: Record<string, number> = {
      ArrowLeft: split.value - KEY_STEP,
      ArrowRight: split.value + KEY_STEP,
      Home: 0,
      End: 1,
    };
    const target = targets[event.key];
    if (target === undefined) return;
    event.preventDefault();
    split.update(target);
  };

  return (
    <div
      role="slider"
      tabIndex={0}
      className="nx-compare__handle"
      aria-label="Podział porównania"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percent}
      aria-valuetext={`${String(percent)}%: po lewej przed, po prawej po`}
      style={{ insetInlineStart: `${String(percent)}%` }}
      onKeyDown={onKeyDown}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        fromPointer(event);
      }}
      onPointerMove={(event) => {
        if (event.currentTarget.hasPointerCapture(event.pointerId)) fromPointer(event);
      }}
    >
      <span className="nx-compare__line" />
      <span className="nx-compare__knob">
        <IconCompare size={20} />
      </span>
    </div>
  );
}

/** Komponent jest porównaniem przed i po. Uchwyt jest suwakiem: strzałki przesuwają o 5%, Home i End do krańców. */
export function BeforeAfterCompare({
  beforeUrl,
  afterUrl,
  beforeAlt,
  afterAlt,
  position,
  onPositionChange,
  resultOnly = false,
  height,
  className,
  ...rest
}: BeforeAfterCompareProps) {
  const area = useRef<HTMLDivElement>(null);
  const split = useSplit(position, onPositionChange);
  const percent = Math.round(split.value * 100);
  return (
    <div
      ref={area}
      className={cx("nx-compare", className)}
      style={height ? ({ "--nx-compare-height": height } as CSSProperties) : undefined}
      {...rest}
    >
      <img className="nx-compare__image" src={afterUrl} alt={afterAlt} />
      {resultOnly ? null : (
        <img
          className="nx-compare__image"
          src={beforeUrl}
          alt={beforeAlt}
          style={{ clipPath: `inset(0 ${String(100 - percent)}% 0 0)` }}
        />
      )}
      <span className="nx-compare__badge" data-side="before">
        <Badge tone="neutral">Przed</Badge>
      </span>
      <span className="nx-compare__badge" data-side="after">
        <Badge tone="ai">Po</Badge>
      </span>
      {resultOnly ? null : <CompareHandle split={split} area={area} />}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

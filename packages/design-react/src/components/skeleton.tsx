// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/skeleton.tsx
// Responsibility:   Implements skeleton.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { CSSProperties } from "react";
import { cx, type BaseProps } from "../types.ts";

export interface SkeletonProps extends BaseProps {
  shape?: "text" | "circle" | "rect";
  width?: string;
  height?: string;
  /** Pole zawiera liczbę wierszy dla kształtu „text”. */
  lines?: number;
}

const LINE_WIDTHS = ["92%", "76%", "84%", "60%"] as const;

function dimensions(width: string | undefined, height: string | undefined): CSSProperties {
  return {
    ...(width ? { inlineSize: width } : {}),
    ...(height ? { blockSize: height } : {}),
  };
}

/** Szkielet treści; zawsze ukryty dla czytników, wczytywanie ogłasza region nadrzędny (aria-busy). */
export function Skeleton({
  shape = "text",
  width,
  height,
  lines = 1,
  className,
  ...rest
}: SkeletonProps) {
  if (shape === "text" && lines > 1) {
    return (
      <div className={cx("nx-skeleton-lines", className)} aria-hidden="true" {...rest}>
        {Array.from({ length: lines }, (_, index) => (
          <span
            key={index}
            className="nx-skeleton"
            style={dimensions(width ?? LINE_WIDTHS[index % LINE_WIDTHS.length], height)}
          />
        ))}
      </div>
    );
  }
  return (
    <span
      aria-hidden="true"
      className={cx("nx-skeleton", className)}
      data-shape={shape}
      style={dimensions(width, height)}
      {...rest}
    />
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

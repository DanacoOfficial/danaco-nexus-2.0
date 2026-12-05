// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/progress.tsx
// Responsibility:   Implements progress.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { cx, type BaseProps } from "../types.ts";

export interface SpinnerProps extends BaseProps {
  size?: "sm" | "md";
  tone?: "current" | "ai";
  /** Nazwa dostępna; bez niej wskaźnik jest dekoracyjny (aria-hidden). */
  label?: string;
}

export function Spinner({
  size = "sm",
  tone = "current",
  label,
  className,
  ...rest
}: SpinnerProps) {
  return (
    <span
      className={cx("nx-spinner", className)}
      data-size={size}
      data-tone={tone}
      role={label ? "status" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      {...rest}
    />
  );
}

export interface ProgressProps extends BaseProps {
  /** 0–1; brak wartości oznacza postęp nieokreślony. */
  value?: number | undefined;
  tone?: "default" | "ai" | "success" | "danger";
  label?: string;
  valueText?: string | undefined;
}

export function Progress({
  value,
  tone = "default",
  label,
  valueText,
  className,
  ...rest
}: ProgressProps) {
  const percent =
    value === undefined ? undefined : Math.round(Math.min(Math.max(value, 0), 1) * 100);
  return (
    <div className={cx("nx-progress", className)} data-tone={tone} {...rest}>
      {label ? <span className="nx-progress__label">{label}</span> : null}
      <div
        className="nx-progress__track"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        aria-valuetext={valueText}
        aria-label={label ?? valueText ?? "Postęp"}
      >
        {percent === undefined ? (
          <span className="nx-progress__bar" data-indeterminate="" />
        ) : (
          <span className="nx-progress__bar" style={{ inlineSize: `${String(percent)}%` }} />
        )}
      </div>
    </div>
  );
}

export interface ProgressRingProps extends BaseProps {
  /** 0–1. */
  value: number;
  size?: 16 | 20 | 24;
  label: string;
}

const RING_STROKE = 3;

export function ProgressRing({ value, size = 20, label, className, ...rest }: ProgressRingProps) {
  const part = Math.min(Math.max(value, 0), 1);
  const radius = (size - RING_STROKE) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;
  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${String(size)} ${String(size)}`}
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(part * 100)}
      aria-label={label}
      className={cx("nx-progress-ring", className)}
      {...rest}
    >
      <circle
        className="nx-progress-ring__track"
        cx={center}
        cy={center}
        r={radius}
        fill="none"
        strokeWidth={RING_STROKE}
      />
      <circle
        className="nx-progress-ring__value"
        cx={center}
        cy={center}
        r={radius}
        fill="none"
        strokeWidth={RING_STROKE}
        strokeLinecap="round"
        strokeDasharray={`${String(circumference * part)} ${String(circumference)}`}
        transform={`rotate(-90 ${String(center)} ${String(center)})`}
      />
    </svg>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

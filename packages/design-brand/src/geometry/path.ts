// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/geometry/path.ts
// Responsibility:   Implements path.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { n } from "../number-text.js";
import { round } from "./tile.js";

export interface Point {
  readonly x: number;
  readonly y: number;
}

export type Segment =
  | { readonly kind: "move"; readonly x: number; readonly y: number }
  | { readonly kind: "line"; readonly x: number; readonly y: number }
  | {
      readonly kind: "arc";
      readonly cx: number;
      readonly cy: number;
      readonly r: number;
      readonly from: number;
      readonly to: number;
    };

type ArcSegment = Extract<Segment, { readonly kind: "arc" }>;

export interface Bounds {
  readonly minX: number;
  readonly minY: number;
  readonly maxX: number;
  readonly maxY: number;
}

const ARC_SAMPLE_STEP = 3;

export function polar(cx: number, cy: number, radius: number, degrees: number): Point {
  const angle = (degrees * Math.PI) / 180;
  return { x: round(cx + radius * Math.cos(angle)), y: round(cy + radius * Math.sin(angle)) };
}

export const move = (x: number, y: number): Segment => ({ kind: "move", x, y });
export const line = (x: number, y: number): Segment => ({ kind: "line", x, y });

/** Funkcja przyjmuje kąty w stopniach: 0 = godzina 3, rosnąco zgodnie z ruchem wskazówek zegara (oś y w dół). */
export const arc = (cx: number, cy: number, r: number, from: number, to: number): Segment => ({
  kind: "arc",
  cx,
  cy,
  r,
  from,
  to,
});

export function circle(cx: number, cy: number, r: number): Segment[] {
  const start = polar(cx, cy, r, 0);
  return [move(start.x, start.y), arc(cx, cy, r, 0, 180), arc(cx, cy, r, 180, 360)];
}

export function polygon(points: readonly Point[]): Segment[] {
  return points.map((point, index) =>
    index === 0 ? move(point.x, point.y) : line(point.x, point.y),
  );
}

function arcData(segment: ArcSegment, current: Point | undefined): { text: string; end: Point } {
  const start = polar(segment.cx, segment.cy, segment.r, segment.from);
  const end = polar(segment.cx, segment.cy, segment.r, segment.to);
  const delta = segment.to - segment.from;
  const reachesStart = current?.x === start.x && current.y === start.y;
  const approach = reachesStart
    ? ""
    : `${current === undefined ? "M" : "L"}${n(start.x)} ${n(start.y)}`;
  const large = Math.abs(delta) > 180 ? 1 : 0;
  const sweep = delta > 0 ? 1 : 0;
  const sweepData = `A${n(segment.r)} ${n(segment.r)} 0 ${n(large)} ${n(sweep)} ${n(end.x)} ${n(end.y)}`;
  return { text: approach + sweepData, end };
}

export function pathData(segments: readonly Segment[], closed = false): string {
  let current: Point | undefined;
  const parts: string[] = [];
  for (const segment of segments) {
    if (segment.kind === "arc") {
      const arcPart = arcData(segment, current);
      parts.push(arcPart.text);
      current = arcPart.end;
    } else {
      parts.push(`${segment.kind === "move" ? "M" : "L"}${n(segment.x)} ${n(segment.y)}`);
      current = { x: segment.x, y: segment.y };
    }
  }
  return closed ? `${parts.join("")}Z` : parts.join("");
}

function segmentPoints(segment: Segment): Point[] {
  if (segment.kind !== "arc") {
    return [{ x: segment.x, y: segment.y }];
  }
  const steps = Math.max(1, Math.ceil(Math.abs(segment.to - segment.from) / ARC_SAMPLE_STEP));
  const points: Point[] = [];
  for (let step = 0; step <= steps; step += 1) {
    const degrees = segment.from + ((segment.to - segment.from) * step) / steps;
    points.push(polar(segment.cx, segment.cy, segment.r, degrees));
  }
  return points;
}

export function segmentBounds(segments: readonly Segment[]): Bounds {
  const points = segments.flatMap(segmentPoints);
  if (points.length === 0) {
    throw new Error("Pusta ścieżka nie ma obrysu");
  }
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  return {
    minX: Math.min(...xs),
    minY: Math.min(...ys),
    maxX: Math.max(...xs),
    maxY: Math.max(...ys),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

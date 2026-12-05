// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/values.ts
// Responsibility:   Implements values.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { CSS_PREFIX } from "./types.ts";

interface UnitValue {
  readonly value: number;
  readonly unit: string;
}

type Fields = Readonly<Record<string, unknown>>;

const REFERENCE = /^\{([^}]+)\}$/;
const SHADOW_LENGTHS = ["offsetX", "offsetY", "blur", "spread"] as const;

function isUnitValue(value: unknown): value is UnitValue {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as UnitValue).value === "number" &&
    typeof (value as UnitValue).unit === "string"
  );
}

function isFields(value: unknown): value is Fields {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function referenceName(original: unknown): string | undefined {
  if (typeof original !== "string") return undefined;
  const match = REFERENCE.exec(original);
  return match?.[1] === undefined ? undefined : `--${CSS_PREFIX}-${match[1].replaceAll(".", "-")}`;
}

function unitToCss(value: unknown, context: string): string {
  if (!isUnitValue(value)) throw new Error(`${context}: oczekiwano obiektu { value, unit }`);
  return `${String(value.value)}${value.unit}`;
}

function numberToCss(value: unknown, context: string): string {
  if (typeof value !== "number") throw new Error(`${context}: oczekiwano liczby`);
  return String(value);
}

function familyToCss(value: unknown, context: string): string {
  if (!Array.isArray(value)) throw new Error(`${context}: oczekiwano listy krojów`);
  return value
    .map((family) => {
      const name = String(family);
      return name.includes(" ") ? `"${name}"` : name;
    })
    .join(", ");
}

function cubicBezierToCss(value: unknown, context: string): string {
  if (!Array.isArray(value) || value.length !== 4) {
    throw new Error(`${context}: krzywa wymaga czterech liczb`);
  }
  return `cubic-bezier(${value.join(", ")})`;
}

function asFields(value: unknown, context: string): Fields {
  if (!isFields(value)) throw new Error(`${context}: oczekiwano obiektu`);
  return value;
}

function asList(value: unknown, context: string): unknown[] {
  if (!Array.isArray(value)) throw new Error(`${context}: oczekiwano listy`);
  return value as unknown[];
}

function originalFields(original: unknown): Fields | undefined {
  return isFields(original) ? original : undefined;
}

function originalEntry(original: unknown, index: number): Fields | undefined {
  return Array.isArray(original) ? originalFields((original as unknown[])[index]) : undefined;
}

function shadowToCss(value: unknown, original: unknown, useReferences: boolean, ctx: string) {
  return asList(value, ctx)
    .map((entry, index) => {
      const layer = asFields(entry, ctx);
      const source = originalEntry(original, index);
      const lengths = SHADOW_LENGTHS.map((key) => unitToCss(layer[key], `${ctx}.${key}`));
      const color = toCss("color", layer["color"], source?.["color"], useReferences, ctx);
      return [layer["inset"] === true ? "inset" : "", ...lengths, color]
        .filter((part) => part !== "")
        .join(" ");
    })
    .join(", ");
}

function gradientToCss(value: unknown, original: unknown, useReferences: boolean, ctx: string) {
  const stops = asList(value, ctx).map((entry, index) => {
    const stop = asFields(entry, ctx);
    const source = originalEntry(original, index);
    const color = toCss("color", stop["color"], source?.["color"], useReferences, ctx);
    const position = Math.round(Number(stop["position"]) * 10000) / 100;
    return `${color} ${String(position)}%`;
  });
  return `linear-gradient(135deg, ${stops.join(", ")})`;
}

function typographyToCss(value: unknown, original: unknown, useReferences: boolean, ctx: string) {
  const fields = asFields(value, ctx);
  const source = originalFields(original);
  const part = (key: string, type: string): string =>
    toCss(type, fields[key], source?.[key], useReferences, `${ctx}.${key}`);
  const weight = part("fontWeight", "fontWeight");
  const size = part("fontSize", "dimension");
  const lineHeight = part("lineHeight", "number");
  return `${weight} ${size}/${lineHeight} ${part("fontFamily", "fontFamily")}`;
}

function textToCss(value: unknown, context: string): string {
  if (typeof value !== "string") throw new Error(`${context}: oczekiwano tekstu`);
  return value;
}

const SCALAR_CONVERTERS = new Map<string, (value: unknown, context: string) => string>([
  ["color", textToCss],
  ["string", textToCss],
  ["dimension", unitToCss],
  ["duration", unitToCss],
  ["number", numberToCss],
  ["fontWeight", numberToCss],
  ["fontFamily", familyToCss],
  ["cubicBezier", cubicBezierToCss],
]);

/**
 * Funkcja zamienia wartości DTCG 2025 (wymiary i czasy jako obiekty `{ value, unit }`) na tekst CSS.
 * Przy `useReferences` token będący czystym odwołaniem staje się `var(--nx-…)`.
 */
export function toCss(
  type: string,
  value: unknown,
  original: unknown,
  useReferences: boolean,
  context: string,
): string {
  const reference = useReferences ? referenceName(original) : undefined;
  if (reference !== undefined) return `var(${reference})`;
  const scalar = SCALAR_CONVERTERS.get(type);
  if (scalar !== undefined) return scalar(value, context);
  switch (type) {
    case "shadow":
      return shadowToCss(value, original, useReferences, context);
    case "gradient":
      return gradientToCss(value, original, useReferences, context);
    case "typography":
      return typographyToCss(value, original, useReferences, context);
    default:
      throw new Error(`${context}: nieobsługiwany typ tokenu ${type}`);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

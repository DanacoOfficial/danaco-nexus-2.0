// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/svg.ts
// Responsibility:   Implements svg.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type IconTag = "path" | "circle" | "rect" | "line" | "polyline" | "polygon" | "ellipse";
export type IconAttributes = Readonly<Record<string, string>>;
export type IconNode = readonly [tag: IconTag, attributes: IconAttributes];

export interface ParsedSvg {
  readonly viewBox: string;
  readonly nodes: readonly IconNode[];
}

const LEADING_COMMENTS_PATTERN = /^(?:\s*<!--[\s\S]*?-->)+/;
const ROOT_PATTERN = /^<svg\s([^>]*)>(.*)<\/svg>\s*$/s;
const ATTRIBUTE_PATTERN = /([A-Za-z-]+)="([^"]*)"/g;
const CHILD_PATTERN = /<([a-z]+)((?:\s+[A-Za-z-]+="[^"]*")*)\s*\/>/y;
const TAGS: ReadonlySet<string> = new Set([
  "path",
  "circle",
  "rect",
  "line",
  "polyline",
  "polygon",
  "ellipse",
]);

function group(match: RegExpExecArray | RegExpMatchArray, index: number): string {
  return match[index] ?? "";
}

function readAttributes(source: string): Record<string, string> {
  const attributes: Record<string, string> = {};
  for (const match of source.matchAll(ATTRIBUTE_PATTERN)) {
    attributes[group(match, 1)] = group(match, 2);
  }
  return attributes;
}

function isIconTag(tag: string): tag is IconTag {
  return TAGS.has(tag);
}

export function parseSvg(source: string): ParsedSvg {
  const root = ROOT_PATTERN.exec(source.replace(LEADING_COMMENTS_PATTERN, "").trim());
  if (!root) {
    throw new Error("Plik SVG nie ma pojedynczego elementu głównego svg.");
  }
  const viewBox = readAttributes(group(root, 1))["viewBox"] ?? "";
  const body = group(root, 2);
  const nodes: IconNode[] = [];
  let position = 0;
  while (position < body.length) {
    CHILD_PATTERN.lastIndex = position;
    const child = CHILD_PATTERN.exec(body);
    const tag = child === null ? "" : group(child, 1);
    if (child === null || !isIconTag(tag)) {
      throw new Error(`Nieobsługiwany element SVG na pozycji ${String(position)}.`);
    }
    nodes.push([tag, readAttributes(group(child, 2))]);
    position = CHILD_PATTERN.lastIndex;
  }
  return { viewBox, nodes };
}

function escapeAttribute(value: string): string {
  return value.replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;");
}

export function renderNodes(nodes: readonly IconNode[]): string {
  return nodes
    .map(([tag, attributes]) => {
      const list = Object.entries(attributes)
        .map(([name, value]) => ` ${name}="${escapeAttribute(value)}"`)
        .join("");
      return `<${tag}${list}/>`;
    })
    .join("");
}

export function toPascalCase(name: string): string {
  return name
    .split("-")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join("");
}

export function toCamelCaseAttribute(name: string): string {
  return name.replace(/-([a-z])/g, (_, letter: string) => letter.toUpperCase());
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/styles.ts
// Responsibility:   Implements styles.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { bundleCss } from "@nexus/design-styles";

type StyleRoot = Document | ShadowRoot;

type DisplayMode = "contents" | "none";

const hostRules = new Map<string, DisplayMode>();
const adoptedRoots = new WeakSet<StyleRoot>();
let componentSheet: CSSStyleSheet | null = null;
let hostSheet: CSSStyleSheet | null = null;

function hostCss(): string {
  return [...hostRules].map(([tag, display]) => `${tag} { display: ${display}; }`).join("\n");
}

/**
 * Elementy rysują znaczniki z klasami `.nx-*` we własnym drzewie światła, więc sam element
 * nie ma być polem układu. Reguła jest aktualizowana przy każdej rejestracji elementu.
 */
export function registerHostDisplay(tag: string, display: DisplayMode): void {
  hostRules.set(tag, display);
  hostSheet?.replaceSync(hostCss());
}

function supportsAdoption(root: StyleRoot): boolean {
  return typeof CSSStyleSheet === "function" && "adoptedStyleSheets" in root;
}

function adoptSheets(root: StyleRoot): void {
  componentSheet ??= new CSSStyleSheet();
  componentSheet.replaceSync(bundleCss());
  if (hostSheet === null) {
    hostSheet = new CSSStyleSheet();
    hostSheet.replaceSync(hostCss());
  }
  root.adoptedStyleSheets = [...root.adoptedStyleSheets, componentSheet, hostSheet];
}

function injectStyleElement(root: StyleRoot): void {
  const isDocument = root.nodeType === Node.DOCUMENT_NODE;
  const owner = isDocument ? (root as Document) : (root.ownerDocument ?? document);
  const element = owner.createElement("style");
  element.textContent = `${bundleCss()}\n${hostCss()}`;
  (isDocument ? (root as Document).head : root).append(element);
}

/**
 * Wspólne arkusze dołączane do dokumentu (albo cienia, w którym stoi element) przez
 * `adoptedStyleSheets`, raz na korzeń. Element `<style>` służy tylko przeglądarkom bez tego
 * interfejsu i nie jest używany tam, gdzie polityka CSP zabrania wstawionych stylów.
 */
export function ensureComponentStyles(root: StyleRoot): void {
  if (adoptedRoots.has(root)) return;
  adoptedRoots.add(root);
  if (supportsAdoption(root)) adoptSheets(root);
  else injectStyleElement(root);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

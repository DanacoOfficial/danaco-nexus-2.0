/**
 * Reguła motion systemu Nexus: animowane są wyłącznie właściwości obsługiwane przez kompozytor
 * (transform i pokrewne, opacity). `overlay` i `display` z `allow-discrete` są dozwolone — nie animują pikseli,
 * tylko odraczają zdjęcie elementu z top layer do końca animacji wyjścia.
 */

const COMPOSITED = new Set(['transform', 'translate', 'scale', 'rotate', 'opacity']);
const DISCRETE = new Set(['overlay', 'display']);

function splitTopLevel(value: string): string[] {
  const parts: string[] = [];
  let depth = 0;
  let current = '';
  for (const char of value) {
    if (char === '(') depth += 1;
    if (char === ')') depth -= 1;
    if (char === ',' && depth === 0) {
      parts.push(current.trim());
      current = '';
    } else {
      current += char;
    }
  }
  parts.push(current.trim());
  return parts.filter((part) => part !== '');
}

function stripComments(css: string): string {
  return css.replace(/\/\*[\s\S]*?\*\//g, '');
}

export function findMotionViolations(css: string): string[] {
  const source = stripComments(css);
  const violations: string[] = [];

  for (const match of source.matchAll(/(?:^|[;{\s])transition(-property)?\s*:\s*([^;}]+)/g)) {
    const isPropertyList = match[1] !== undefined;
    for (const part of splitTopLevel(String(match[2]))) {
      const property = String(part.split(/\s+/)[0]);
      if (property === 'none') continue;
      const allowed =
        COMPOSITED.has(property) ||
        (!isPropertyList && DISCRETE.has(property) && part.includes('allow-discrete'));
      if (!allowed) violations.push(`transition: ${property}`);
    }
  }

  for (const match of source.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}/g)) {
    for (const declaration of String(match[2]).matchAll(/([\w-]+)\s*:/g)) {
      const property = String(declaration[1]);
      if (!COMPOSITED.has(property)) violations.push(`@keyframes ${String(match[1])}: ${property}`);
    }
  }
  return violations;
}

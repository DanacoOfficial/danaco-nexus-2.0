/**
 * Zamiana wartości W3C Design Tokens (format 2025.10: wymiary i czasy jako obiekty `{ value, unit }`)
 * na tekst CSS. Style Dictionary przekazuje tu wartości po rozwiązaniu odwołań.
 */

interface UnitValue {
  readonly value: number;
  readonly unit: string;
}

interface ShadowValue {
  readonly color: string;
  readonly offsetX: UnitValue;
  readonly offsetY: UnitValue;
  readonly blur: UnitValue;
  readonly spread: UnitValue;
  readonly inset?: boolean;
}

function isUnitValue(value: unknown): value is UnitValue {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as UnitValue).value === 'number' &&
    typeof (value as UnitValue).unit === 'string'
  );
}

function unitToCss(value: unknown, context: string): string {
  if (!isUnitValue(value)) {
    throw new Error(`${context}: oczekiwano obiektu { value, unit }`);
  }
  return value.value === 0 ? '0' : `${value.value}${value.unit}`;
}

function quoteFamily(family: string): string {
  const generic = [
    'system-ui',
    'sans-serif',
    'serif',
    'monospace',
    'ui-monospace',
    '-apple-system',
  ];
  return generic.includes(family) ? family : `'${family}'`;
}

function shadowToCss(shadow: ShadowValue, context: string): string {
  const parts = [
    shadow.inset === true ? 'inset' : '',
    unitToCss(shadow.offsetX, context),
    unitToCss(shadow.offsetY, context),
    unitToCss(shadow.blur, context),
    unitToCss(shadow.spread, context),
    shadow.color,
  ];
  return parts.filter((part) => part !== '').join(' ');
}

export function tokenValueToCss(type: string, value: unknown, context: string): string {
  switch (type) {
    case 'color':
      if (typeof value !== 'string') throw new Error(`${context}: kolor musi być tekstem`);
      return value.toLowerCase();
    case 'dimension':
      return unitToCss(value, context);
    case 'duration':
      if (!isUnitValue(value)) throw new Error(`${context}: oczekiwano obiektu { value, unit }`);
      return `${value.value}${value.unit}`;
    case 'number':
    case 'fontWeight':
      if (typeof value !== 'number') throw new Error(`${context}: oczekiwano liczby`);
      return String(value);
    case 'fontFamily':
      if (typeof value === 'string') return quoteFamily(value);
      if (!Array.isArray(value)) throw new Error(`${context}: oczekiwano listy krojów`);
      return value.map((family) => quoteFamily(String(family))).join(', ');
    case 'cubicBezier':
      if (!Array.isArray(value) || value.length !== 4) {
        throw new Error(`${context}: krzywa wymaga czterech liczb`);
      }
      return `cubic-bezier(${value.join(', ')})`;
    case 'shadow': {
      const layers = Array.isArray(value) ? (value as ShadowValue[]) : [value as ShadowValue];
      return layers.map((layer) => shadowToCss(layer, context)).join(', ');
    }
    default:
      throw new Error(`${context}: nieobsługiwany typ tokenu ${type}`);
  }
}

import { css, unsafeCSS, type CSSResult } from 'lit';
import { componentCss, type ComponentStyleName } from '@nexus/styles';

/**
 * Style komponentu w shadow DOM: wspólna baza + arkusz komponentu z @nexus/styles (te same pliki co w @nexus/react).
 * Host ma `display: contents`, więc w układzie strony liczy się tylko wewnętrzny element — tak samo jak w React.
 */
export function stylesFor(...names: ComponentStyleName[]): CSSResult[] {
  return [
    css`
      :host {
        display: contents;
      }
    `,
    unsafeCSS(componentCss.base),
    ...names.map((name) => unsafeCSS(componentCss[name])),
  ];
}

export function initials(name: string): string {
  const words = name
    .trim()
    .split(/\s+/)
    .filter((word) => word !== '');
  const letters = words.length > 1 ? [words[0], words.at(-1)] : words;
  return letters.map((word) => String(word).charAt(0).toUpperCase()).join('');
}

/** Przesuwa indeks w liście z zawijaniem — nawigacja strzałkami w menu i kartach (wzorce ARIA APG). */
export function moveIndex(current: number, key: string, length: number): number | undefined {
  switch (key) {
    case 'ArrowDown':
    case 'ArrowRight':
      return (current + 1) % length;
    case 'ArrowUp':
    case 'ArrowLeft':
      return (current - 1 + length) % length;
    case 'Home':
      return 0;
    case 'End':
      return length - 1;
    default:
      return undefined;
  }
}

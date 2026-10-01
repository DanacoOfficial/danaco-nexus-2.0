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

/** Atrybut logiczny w stylu `?data-x` z Lit: obecny jako pusty tekst albo nieobecny. */
export function flag(value: boolean | undefined): '' | undefined {
  return value === true ? '' : undefined;
}

/**
 * Pary tekst/tło i kontrolka/tło, które występują w komponentach Nexus.
 * Progi WCAG 2.2 AA: 4.5:1 dla tekstu (1.4.3), 3:1 dla elementów interfejsu i fokusu (1.4.11).
 * Dodanie nowej kombinacji w komponencie wymaga dopisania pary tutaj — test sprawdza wszystkie motywy.
 */

export const TEXT_MIN_RATIO = 4.5;
export const NON_TEXT_MIN_RATIO = 3;

export interface ContrastPair {
  readonly foreground: string;
  readonly background: string;
  readonly minimum: number;
  readonly usage: string;
}

const TEXT_TOKENS = ['fg.default', 'fg.muted', 'fg.faint', 'fg.accent'] as const;
const SURFACES = [
  'bg.canvas',
  'bg.surface',
  'bg.surface-raised',
  'bg.subtle',
  'bg.overlay',
] as const;
const STATUSES = ['success', 'warning', 'danger', 'info'] as const;

export function buildContrastPairs(): ContrastPair[] {
  const pairs: ContrastPair[] = [];
  for (const text of TEXT_TOKENS) {
    for (const surface of SURFACES) {
      pairs.push({
        foreground: text,
        background: surface,
        minimum: TEXT_MIN_RATIO,
        usage: 'tekst na powierzchni',
      });
    }
  }
  for (const accent of ['accent.default', 'accent.hover', 'accent.active']) {
    pairs.push({
      foreground: 'fg.on-accent',
      background: accent,
      minimum: TEXT_MIN_RATIO,
      usage: 'etykieta przycisku głównego',
    });
  }
  pairs.push({
    foreground: 'accent.on-subtle',
    background: 'accent.subtle',
    minimum: TEXT_MIN_RATIO,
    usage: 'tekst elementu wybranego',
  });
  pairs.push({
    foreground: 'fg.default',
    background: 'accent.subtle',
    minimum: TEXT_MIN_RATIO,
    usage: 'tekst wiersza wybranego',
  });
  for (const status of STATUSES) {
    pairs.push({
      foreground: `status.${status}.fg`,
      background: `status.${status}.bg`,
      minimum: TEXT_MIN_RATIO,
      usage: `komunikat ${status}`,
    });
    for (const surface of ['bg.surface', 'bg.canvas']) {
      pairs.push({
        foreground: `status.${status}.fg`,
        background: surface,
        minimum: TEXT_MIN_RATIO,
        usage: `tekst statusu ${status}`,
      });
    }
  }
  for (const surface of SURFACES) {
    pairs.push({
      foreground: 'border.strong',
      background: surface,
      minimum: NON_TEXT_MIN_RATIO,
      usage: 'obrys pola',
    });
    pairs.push({
      foreground: 'border.focus',
      background: surface,
      minimum: NON_TEXT_MIN_RATIO,
      usage: 'pierścień fokusu',
    });
    pairs.push({
      foreground: 'accent.default',
      background: surface,
      minimum: NON_TEXT_MIN_RATIO,
      usage: 'przycisk główny, przełącznik włączony',
    });
  }
  return pairs;
}

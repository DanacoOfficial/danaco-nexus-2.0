import { describe, expect, it } from 'vitest';
import { join } from 'node:path';
import { resolveTokens } from '../src/resolve.ts';
import { THEMES } from '../src/formats/types.ts';

describe('resolveTokens', () => {
  it('rozwiązuje tokeny bazowe raz i tokeny semantyczne dla każdego motywu', async () => {
    const { core, themes } = await resolveTokens(join(import.meta.dirname, '..', 'src'));
    const corePaths = core.map((entry) => entry.path.join('.'));
    expect(corePaths).toContain('motion.easing.emphasized');
    expect(corePaths).toContain('z-index.modal');
    for (const theme of THEMES) {
      const values = new Map(themes[theme].map((entry) => [entry.path.join('.'), entry.value]));
      expect(values.get('elevation.modal')).toBe(values.get('shadow.4'));
      expect(values.has('color.iris.600')).toBe(false);
    }
    expect(
      new Map(themes.amoled.map((entry) => [entry.path.join('.'), entry.value])).get('bg.canvas'),
    ).toBe('#000000');
  });
});

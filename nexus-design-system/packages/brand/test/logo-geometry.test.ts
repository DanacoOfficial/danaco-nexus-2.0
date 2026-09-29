import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  AURORA_STOPS,
  colorSymbolSvg,
  GLYPHS,
  glyphSvg,
  monoSymbolSvg,
  smallSymbolSvg,
  superellipsePath,
} from '../src/logo-geometry.ts';

const reference = readFileSync(
  join(import.meta.dirname, '..', 'src', 'logo', 'reference', 'danaco-nexus-symbol.svg'),
  'utf8',
);

describe('geometria sygnetu', () => {
  it('kafel jest identyczny z kaflem znaku Danaco Nexus (superelipsa n = 4,6)', () => {
    expect(reference).toContain(`d="${superellipsePath()}"`);
  });
  it('gradient Aurora ma przystanki znaku macierzystego', () => {
    for (const [offset, color] of AURORA_STOPS) {
      expect(reference).toContain(`<stop offset="${offset}" stop-color="${color}"/>`);
    }
  });
  it('łuk kierunku arch-one jest łukiem znaku Danaco Nexus', () => {
    const arch = GLYPHS['arch-one'].path.split('Z')[0];
    expect(reference).toContain(`${arch}Z`);
  });
  it('składa sygnet pełnobarwny, jednobarwny i sam glif', () => {
    const glyph = GLYPHS['arch-one'];
    expect(colorSymbolSvg(glyph)).toContain('fill="url(#n1a)"');
    expect(colorSymbolSvg(glyph)).toContain('viewBox="0 0 84 84"');
    expect(monoSymbolSvg(glyph)).toContain(`d="${superellipsePath()}${glyph.path}"`);
    expect(glyphSvg(glyph)).not.toContain('url(#');
  });
  it('odrzuca wersję z wycięciem dla glifu z nakładającymi się konturami', () => {
    expect(() => monoSymbolSvg(GLYPHS.monogram)).toThrow('nie ma wersji z wycięciem');
    expect(glyphSvg(GLYPHS.monogram)).toContain('fill-rule="nonzero"');
  });
});

describe('rysunek 16 px', () => {
  it('ma własną siatkę 16 px i kafel n = 3,6', () => {
    const svg = smallSymbolSvg();
    expect(svg).toContain('viewBox="0 0 16 16"');
    expect(svg).toContain(`d="${superellipsePath(16, 3.6)}"`);
  });
});

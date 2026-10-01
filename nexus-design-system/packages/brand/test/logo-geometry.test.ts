import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  AURORA_STOPS,
  LAGUNA_STOPS,
  colorSymbolSvg,
  GLYPHS,
  glyphSvg,
  monoSymbolSvg,
  satellitePath,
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
  it('gradient Laguna różni się od Aurory i kończy się jej barwą Iris', () => {
    expect(LAGUNA_STOPS.map(([, color]) => color)).not.toEqual(
      AURORA_STOPS.map(([, color]) => color),
    );
    expect(LAGUNA_STOPS.at(-1)?.[1]).toBe('#5932FF');
    expect(colorSymbolSvg(GLYPHS.satellite)).toContain('<stop offset="0" stop-color="#16DDAB"/>');
  });
  it('satelita: pierścień na osi łuku rodziny (R 25 / R 13) i punkt r 6,5 w przerwie na 45°', () => {
    const path = GLYPHS.satellite.path;
    expect(path).toContain('A25 25 0 1 1');
    expect(path).toContain('A13 13 0 1 0');
    expect(path).toContain('A6.5 6.5 0 1 1');
    expect(path.match(/Z/g)).toHaveLength(2);
    expect(GLYPHS.satellite.fillRule).toBe('evenodd');
  });
  it('satelita: środki zakończenia i punktu dzieli cap + luz + punkt (6 + 3,5 + 6,5 j.)', () => {
    const start = /^M([\d.]+) ([\d.]+)A/.exec(GLYPHS.satellite.path);
    const angle = Math.atan2(Number(start?.[2]) - 42, Number(start?.[1]) - 42);
    const dx = 19 * Math.cos(angle) - 19 * Math.cos(-Math.PI / 4);
    const dy = 19 * Math.sin(angle) - 19 * Math.sin(-Math.PI / 4);
    expect(Math.hypot(dx, dy)).toBeCloseTo(16, 1);
  });
  it('składa sygnet pełnobarwny, jednobarwny i sam glif', () => {
    const glyph = GLYPHS.satellite;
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
    expect(svg).toContain(`d="${satellitePath(7.25, 8.75, 4, 1, 1.35, 1.4, -45)}"`);
  });
});

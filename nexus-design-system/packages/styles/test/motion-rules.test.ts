import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { findMotionViolations } from '../src/motion-rules.ts';

const cssDir = join(import.meta.dirname, '..', 'src');

describe('findMotionViolations', () => {
  it('akceptuje transform, opacity i dyskretne overlay/display', () => {
    const css = `.a { transition: transform 1s ease, opacity 1s cubic-bezier(0, 0, 0, 1), overlay 1s allow-discrete, display 1s allow-discrete; }
      .b { transition-property: opacity, scale; }
      .c { transition: none; }
      @keyframes ok { from { opacity: 0; transform: translateY(4px); } to { rotate: 10deg; } }`;
    expect(findMotionViolations(css)).toEqual([]);
  });

  it('wykrywa animowanie właściwości wymagających layoutu lub paint', () => {
    const css = `.a { color: red; transition: background-color 1s, width 2s; }
      .b { transition-property: display; }
      .c { transition: display 1s; }
      /* transition: height 1s — komentarz nie jest regułą */
      @keyframes bad { from { height: 0; opacity: 0; } }`;
    expect(findMotionViolations(css)).toEqual([
      'transition: background-color',
      'transition: width',
      'transition: display',
      'transition: display',
      '@keyframes bad: height',
    ]);
  });

  it.each(readdirSync(cssDir).filter((name) => name.endsWith('.css')))(
    'arkusz %s animuje wyłącznie transform i opacity',
    (file) => {
      expect(findMotionViolations(readFileSync(join(cssDir, file), 'utf8'))).toEqual([]);
    },
  );
});

import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { directionsMockupSvg } from '../src/compose.ts';
import { GLYPHS } from '../src/logo-geometry.ts';
import { renderPng } from '../src/raster.ts';

const packageDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const directionsDir = join(packageDir, 'src', 'logo', 'directions');
// Pierwszy wiersz: znak macierzysty Danaco Nexus jako wzorzec spójności rodziny.
const reference = await readFile(
  join(packageDir, 'src', 'logo', 'reference', 'danaco-nexus-symbol.svg'),
  'utf8',
);
const directions = [
  { name: 'danaco-nexus', light: reference, dark: reference },
  ...(await Promise.all(
    Object.keys(GLYPHS).map(async (name) => {
      const svg = await readFile(join(directionsDir, `${name}.svg`), 'utf8');
      return { name, light: svg, dark: svg };
    }),
  )),
];
const svg = directionsMockupSvg(directions);
const out = join(packageDir, 'assets', 'mockups');
await mkdir(out, { recursive: true });
await writeFile(join(out, 'logo-directions.svg'), svg);
await writeFile(join(out, 'logo-directions.png'), renderPng(svg, 1200));
process.stdout.write(`Makieta kierunków: ${join(out, 'logo-directions.png')}\n`);

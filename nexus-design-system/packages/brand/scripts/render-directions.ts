import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { directionsMockupSvg } from '../src/compose.ts';
import { renderPng } from '../src/raster.ts';

const packageDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const directionsDir = join(packageDir, 'src', 'logo', 'directions');
const names = ['monogram', 'node', 'portal', 'ribbon'];
const directions = await Promise.all(
  names.map(async (name) => ({
    name,
    light: await readFile(join(directionsDir, `${name}-light.svg`), 'utf8'),
    dark: await readFile(join(directionsDir, `${name}-dark.svg`), 'utf8'),
  })),
);
const svg = directionsMockupSvg(directions);
const out = join(packageDir, 'assets', 'mockups');
await mkdir(out, { recursive: true });
await writeFile(join(out, 'logo-directions.svg'), svg);
await writeFile(join(out, 'logo-directions.png'), renderPng(svg, 1200));
process.stdout.write(`Makieta kierunków: ${join(out, 'logo-directions.png')}\n`);

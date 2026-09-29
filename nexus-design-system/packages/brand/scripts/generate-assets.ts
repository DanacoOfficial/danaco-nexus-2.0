import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildAssetPlan } from '../src/assets.ts';

const packageDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const logoDir = join(packageDir, 'src', 'logo', 'final');
const read = (name: string) => readFile(join(logoDir, name), 'utf8');
const plan = buildAssetPlan({
  symbolLight: await read('symbol-light.svg'),
  symbolDark: await read('symbol-dark.svg'),
  symbolMono: await read('symbol-mono.svg'),
  glyph: await read('symbol-monochrome-glyph.svg'),
});
const out = join(packageDir, 'assets');
// Makiety kierunków (scripts/render-directions.ts) są zachowywane; pozostałe katalogi generowane od zera.
for (const directory of [
  'logo',
  'favicon',
  'windows',
  'macos',
  'linux',
  'splash',
  'banners',
  'stores',
]) {
  await rm(join(out, directory), { recursive: true, force: true });
}
for (const asset of plan) {
  const target = join(out, asset.path);
  await mkdir(dirname(target), { recursive: true });
  await writeFile(target, asset.content);
}
process.stdout.write(`Wygenerowano ${plan.length} assetów w ${out}\n`);

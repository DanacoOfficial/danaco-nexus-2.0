import { mkdir, readdir, rm, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  colorSymbolSvg,
  GLYPHS,
  glyphSvg,
  monoSymbolSvg,
  smallSymbolSvg,
  type DirectionName,
} from '../src/logo-geometry.ts';

/** Kierunek wybrany w ADR-0046 (zastępuje arch-one z ADR-0019). */
const CHOSEN: DirectionName = 'satellite';

const logoDir = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'logo');
const directionsDir = join(logoDir, 'directions');
const finalDir = join(logoDir, 'final');
for (const directory of [directionsDir, finalDir]) {
  await rm(directory, { recursive: true, force: true });
  await mkdir(directory, { recursive: true });
}
for (const [name, glyph] of Object.entries(GLYPHS)) {
  await writeFile(join(directionsDir, `${name}.svg`), colorSymbolSvg(glyph));
}
const chosen = GLYPHS[CHOSEN];
await writeFile(join(finalDir, 'symbol.svg'), colorSymbolSvg(chosen));
await writeFile(join(finalDir, 'symbol-16.svg'), smallSymbolSvg());
await writeFile(join(finalDir, 'symbol-mono.svg'), monoSymbolSvg(chosen));
await writeFile(join(finalDir, 'symbol-monochrome-glyph.svg'), glyphSvg(chosen));
process.stdout.write(
  `Sygnet (${CHOSEN}) i ${(await readdir(directionsDir)).length} kierunków zapisane w ${logoDir}\n`,
);

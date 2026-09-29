import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { findMotionViolations } from '../src/motion-rules.ts';

const packageDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const cssDir = join(packageDir, 'src');
const files = (await readdir(cssDir)).filter((name) => name.endsWith('.css')).sort();
const entries: string[] = [];
for (const file of files) {
  const css = await readFile(join(cssDir, file), 'utf8');
  const violations = findMotionViolations(css);
  if (violations.length > 0) {
    throw new Error(`${file}: animacja poza transform/opacity: ${violations.join(', ')}`);
  }
  entries.push(`  ${JSON.stringify(file.replace(/\.css$/, ''))}: ${JSON.stringify(css)},`);
}
const moduleSource = `/* Plik generowany z packages/styles/src/*.css — nie edytować ręcznie. */
export const componentCss = {
${entries.join('\n')}
} as const;

export type ComponentStyleName = keyof typeof componentCss;

/** Wszystkie style komponentów w kolejności: base, potem alfabetycznie. */
export const allComponentCss: string = [componentCss.base, ...Object.entries(componentCss)
  .filter(([name]) => name !== 'base')
  .map(([, css]) => css)].join('\\n');
`;
const generated = join(packageDir, 'generated', 'index.ts');
await mkdir(dirname(generated), { recursive: true });
await writeFile(generated, moduleSource);
process.stdout.write(`Style: ${files.length} plików CSS\n`);

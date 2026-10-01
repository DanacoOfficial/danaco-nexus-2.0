import { mkdir, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolveTokens } from '../src/resolve.ts';
import { formatThemesCss } from '../src/formats/css.ts';
import { formatTypeScript } from '../src/formats/typescript.ts';
import { formatChromiumColorHeader } from '../src/formats/chromium.ts';

const packageDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(packageDir, 'dist');
const { core, themes } = await resolveTokens(join(packageDir, 'src'));

const outputs: Record<string, string> = {
  'css/tokens.css': formatThemesCss(core, themes),
  'chromium/nexus_theme_tokens.h': formatChromiumColorHeader(themes),
  'chromium/nexus_tokens.css': formatThemesCss(core, themes),
};

// Moduł TS trafia do generated/ i jest kompilowany do dist/ts (JS + deklaracje) przez tsconfig.dist.json.
const generatedModule = join(packageDir, 'generated', 'tokens.ts');
await mkdir(dirname(generatedModule), { recursive: true });
await writeFile(generatedModule, formatTypeScript(core, themes));

for (const [relative, content] of Object.entries(outputs)) {
  const target = join(dist, relative);
  await mkdir(dirname(target), { recursive: true });
  await writeFile(target, content);
}
process.stdout.write(`Zbudowano ${Object.keys(outputs).length + 1} plików w ${dist}\n`);

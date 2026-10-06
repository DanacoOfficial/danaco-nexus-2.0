import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { THEMES } from "../index.ts";
import { formatChromiumHeader } from "./chromium.ts";
import { formatThemeCss, formatTokensCss } from "./css.ts";
import { formatResolvedJson } from "./json.ts";
import { formatModule, formatModuleDeclarations } from "./module.ts";
import { loadTokenSet } from "./load.ts";
import type { TokenSet } from "./types.ts";

/** Ścieżki plików wynikowych względem katalogu `dist/` i ich treść. */
export function renderOutputs(set: TokenSet): Map<string, string> {
  const outputs = new Map<string, string>([
    ["css/tokens.css", formatTokensCss(set)],
    ["js/tokens.js", formatModule(set)],
    ["js/tokens.d.ts", formatModuleDeclarations(set)],
    ["json/tokens.resolved.json", formatResolvedJson(set)],
    ["chromium/nexus_theme_tokens.h", formatChromiumHeader(set)],
    ["chromium/nexus_tokens.css", formatTokensCss(set)],
  ]);
  for (const theme of THEMES) outputs.set(`css/themes/${theme}.css`, formatThemeCss(theme, set));
  return outputs;
}

/** Buduje wszystkie wyjścia pakietu z `sourceDir` do `outputDir`; zwraca ścieżki zapisanych plików. */
export async function buildTokens(sourceDir: string, outputDir: string): Promise<string[]> {
  const outputs = renderOutputs(await loadTokenSet(sourceDir));
  for (const [relative, content] of outputs) {
    const target = join(outputDir, relative);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, content);
  }
  return [...outputs.keys()];
}

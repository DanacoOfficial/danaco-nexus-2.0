import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { loadCatalog } from "./catalog.ts";
import { buildNodesModule, buildReactModule } from "./modules.ts";
import { buildSprite } from "./sprite.ts";

export function buildGeneratedFiles(packageDir: string): Map<string, string> {
  const icons = loadCatalog(packageDir);
  return new Map([
    ["sprite.svg", buildSprite(icons)],
    ["src/generated/icon-nodes.ts", buildNodesModule(icons)],
    ["src/generated/react-icons.ts", buildReactModule(icons)],
  ]);
}

export function writeGeneratedFiles(packageDir: string): string[] {
  const files = buildGeneratedFiles(packageDir);
  for (const [relativePath, content] of files) {
    const target = join(packageDir, relativePath);
    mkdirSync(dirname(target), { recursive: true });
    writeFileSync(target, content);
  }
  return [...files.keys()];
}

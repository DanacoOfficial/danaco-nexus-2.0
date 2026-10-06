import { toPascalCase } from "../svg.ts";
import type { CatalogIcon } from "./catalog.ts";

const GENERATED_NOTE =
  "// Plik generowany poleceniem `pnpm --filter @nexus/design-icons generate` z svg/ i icons.json. Nie edytować ręcznie.";

export function buildNodesModule(icons: readonly CatalogIcon[]): string {
  const lines = icons.map(
    ({ entry, nodes }) => `  ${JSON.stringify(entry.name)}: ${JSON.stringify(nodes)},`,
  );
  return [
    GENERATED_NOTE,
    "",
    'import type { IconNode } from "../svg.ts";',
    "",
    "export const iconNodes = {",
    ...lines,
    "} as const satisfies Readonly<Record<string, readonly IconNode[]>>;",
    "",
  ].join("\n");
}

export function buildReactModule(icons: readonly CatalogIcon[]): string {
  const lines = icons.map(({ entry }) => {
    const component = `Icon${toPascalCase(entry.name)}`;
    return `export const ${component} = createIcon(${JSON.stringify(entry.name)});`;
  });
  return [
    GENERATED_NOTE,
    "",
    'import { createIcon } from "../react/create-icon.ts";',
    "",
    ...lines,
    "",
  ].join("\n");
}

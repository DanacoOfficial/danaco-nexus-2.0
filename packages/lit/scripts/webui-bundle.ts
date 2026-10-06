import { rolldown, type Plugin } from "rolldown";

/** Adres biblioteki Lit w WebUI Chromium: przeglądarka ładuje ją z zasobów wbudowanych. */
export const CHROMIUM_LIT_URL = "//resources/lit/v3_0/lit.rollup.js";

/** Co Chromium wyprowadza z `lit.rollup.js` (Lit 3.0); kod elementów może używać tylko tych nazw. */
export const CHROMIUM_LIT_EXPORTS: readonly string[] = [
  "AsyncDirective",
  "LitElement",
  "PartType",
  "css",
  "directive",
  "html",
  "nothing",
  "render",
  "repeat",
];

const LIT_SPECIFIER = /^lit(\/.*)?$/;

/** Sprowadza każdy import `lit` i `lit/*` do jednego zewnętrznego adresu Chromium. */
function chromiumLit(): Plugin {
  return {
    name: "chromium-lit",
    resolveId(source) {
      return LIT_SPECIFIER.test(source) ? { id: CHROMIUM_LIT_URL, external: true } : null;
    },
  };
}

/** Buduje jeden plik ESM z kodem elementów i zewnętrznym Lit z Chromium. */
export async function buildWebui(
  input: string,
  file: string,
  alias: Record<string, string> = {},
): Promise<void> {
  const bundle = await rolldown({
    input,
    plugins: [chromiumLit()],
    platform: "browser",
    treeshake: true,
    resolve: { alias },
  });
  await bundle.write({ file, format: "esm", minify: false, sourcemap: false });
  await bundle.close();
}

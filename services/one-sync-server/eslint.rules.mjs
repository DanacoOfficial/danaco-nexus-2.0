// Reguły rozmiaru i granic warstw (zał. A.13); plik zarządzany szkieletem.
// Wtyczki react i boundaries włączają się, gdy repozytorium je zainstaluje.
const SOURCES = ["**/*.{js,jsx,mjs,cjs,ts,tsx}"];
const TESTS = ["**/tests/**", "**/*.{test,spec}.{js,jsx,mjs,cjs,ts,tsx}"];

async function optionalPlugin(name) {
  try {
    const module = await import(name);
    return module.default ?? module;
  } catch {
    return null;
  }
}

const react = await optionalPlugin("eslint-plugin-react");
const boundaries = await optionalPlugin("eslint-plugin-boundaries");

const sizeConfig = {
  files: SOURCES,
  ignores: TESTS,
  rules: {
    "max-lines": ["error", { max: 400 }],
    "max-lines-per-function": ["error", { max: 60 }],
    complexity: ["error", 10],
  },
};

const testConfig = {
  files: TESTS,
  rules: { "max-lines": ["error", { max: 600 }], complexity: ["error", 10] },
};

const reactConfig = react && {
  files: ["**/*.{jsx,tsx}"],
  ignores: TESTS,
  plugins: { react },
  rules: { "react/no-multi-comp": ["error", { ignoreStateless: false }] },
};

const boundariesConfig = boundaries && {
  files: SOURCES,
  plugins: { boundaries },
  settings: {
    "boundaries/elements": [
      { type: "routes", pattern: "**/routes/**" },
      { type: "service", pattern: "**/service/**" },
      { type: "repository", pattern: "**/repository/**" },
    ],
  },
  rules: {
    "boundaries/dependencies": [
      "error",
      {
        default: "allow",
        rules: [
          { from: { type: "routes" }, disallow: { to: { type: "repository" } } },
          { from: { type: "repository" }, disallow: { to: { type: ["routes", "service"] } } },
          { from: { type: "service" }, disallow: { to: { type: "routes" } } },
        ],
      },
    ],
  },
};

export const sizeRules = [sizeConfig, testConfig, reactConfig, boundariesConfig].filter(Boolean);

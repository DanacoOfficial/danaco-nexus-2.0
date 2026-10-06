import tseslint from "typescript-eslint";

import { sizeRules } from "./eslint.rules.mjs";

export default [
  { ignores: ["**/dist/", "coverage/", "packages/billing-client-ts/src/generated/"] },
  { rules: { "no-unused-vars": "error" } },
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: { parser: tseslint.parser },
    plugins: { "@typescript-eslint": tseslint.plugin },
    rules: { "no-unused-vars": "off", "@typescript-eslint/no-unused-vars": ["error", { ignoreRestSiblings: true }] },
  },
  ...sizeRules,
];

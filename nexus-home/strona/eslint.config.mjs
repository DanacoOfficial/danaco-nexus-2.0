import js from "@eslint/js";
import globals from "globals";
import { sizeRules } from "./eslint.rules.mjs";

export default [
  { ignores: ["apps/web/dist/", "apps/web/.astro/", "apps/web/public/"] },
  js.configs.recommended,
  {
    files: ["**/*.mjs", "**/*.js"],
    languageOptions: { globals: { ...globals.node, ...globals.browser } },
    rules: { "no-unused-vars": "error" },
  },
  ...sizeRules,
];

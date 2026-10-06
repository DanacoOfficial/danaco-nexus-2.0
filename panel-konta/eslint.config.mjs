import js from "@eslint/js";
import tseslint from "typescript-eslint";

import { sizeRules } from "./eslint.rules.mjs";

export default tseslint.config(
  { ignores: ["**/dist/", "**/coverage/", "**/node_modules/"] },
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
  },
  { files: ["**/*.mjs"], ...tseslint.configs.disableTypeChecked },
  { settings: { react: { version: "19.3" } }, rules: { "no-unused-vars": "error" } },
  ...sizeRules,
);
